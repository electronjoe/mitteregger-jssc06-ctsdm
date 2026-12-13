"""Phase-indexed invariance with the true unbounded outer quantizer cells.

See saturation.md for the induction, the exact CT stimulus and the trust boundary.
"""
import argparse
from dataclasses import dataclass
from fractions import Fraction as Q
from hashlib import sha256
import json
from math import factorial
from pathlib import Path

from formal import ctsdm_bound as ct

I, require = ct.I, ct.require
# A multiple of 30 keeps half-words and quantizer thresholds exact.
D = 30*10**16
PERIOD, RAMP, BASE = 4000, 4096, 4174
GUARD = 32*D
LIMIT = 16*D//15
# The two resonator rows have a scalar rounding budget in units of 1/D.
ROUND = 32+32+65+1+1+1+2


def _pi():
    """Machin's formula with a two-sided alternating-series error."""
    def atan(q):
        partial = sum(Q((-1)**k, (2*k+1)*q**(2*k+1)) for k in range(26))
        return I(partial, partial+Q(1, 53*q**53))
    return 16*atan(5)-4*atan(239)


def _peak(tenths):
    """Enclose 10^(tenths/200) by comparing integer powers."""
    require(isinstance(tenths, int) and -200 <= tenths <= 0, 'level in tenths of a dB')
    lo, hi = 0, ct.S
    while hi-lo > 1:
        m = (lo+hi)//2
        if m**200 * 10**(-tenths) <= ct.S**200:
            lo = m
        else:
            hi = m
    return I.raw(lo, hi)


def _flow(matrix):
    """One-clock exponential. The Taylor tail uses norm <= 3 as in ct.propagator."""
    require(ct.norm(matrix) <= 3, 'generator norm')
    out = ct.eye(len(matrix))
    for k in range(40, 0, -1):
        out = [[x/k+int(i == j) for j, x in enumerate(row)]
               for i, row in enumerate(ct.mm(matrix, out))]
    rem = 2*Q(3**41, factorial(41))
    return [[x+I(-rem, rem) for x in row] for row in out]


def _rotate(sc, step):
    s, c = sc
    t, d = step
    return s*d+c*t, c*d-s*t


def _phases(step, phase_index, period=PERIOD):
    """Binary products avoid interval wrapping in long rotation recurrences."""
    require(isinstance(phase_index, int) and 0 <= phase_index < 64, 'phase index')
    angle = _pi()/32
    root = _flow([[I(0), angle], [-angle, I(0)]])
    start = I(0), I(1)
    for _ in range(phase_index):
        start = _rotate(start, (root[0][1], root[0][0]))
    values = [start]
    while len(values) < period:
        values += [_rotate(sc, step) for sc in values]
        step = _rotate(step, step)
    return values[:period]


def _scaled(x):
    """Return a fixed-point representative, checking the claimed unit radius."""
    m = ((x.lo+x.hi)*D+ct.S)//(2*ct.S)
    require((m-1)*ct.S <= x.lo*D <= x.hi*D <= (m+1)*ct.S, 'coefficient radius')
    return m


@dataclass(frozen=True)
class Map:
    pair: bool
    tenths: int
    phase_index: int
    rows: tuple
    delay: int
    stimulus: tuple
    period: int = PERIOD
    ramp: int = RAMP

    def at(self, n):
        return self.stimulus[n if n < self.ramp else self.ramp+(n-self.ramp) % self.period]


def model(pair=False, tenths=-6, phase_index=0, *, mhz=None):
    """Enclose the driven CT flow, prior-word hold and current half hold."""
    require(isinstance(pair, bool), 'direct or pair')
    require((PERIOD, RAMP, BASE) == (4000, 4096, 4174) and D % 30 == 0, 'time and scale')
    M, h, k, C, _ = ct.model(pair)
    require(M[0][0].mag() == M[0][1].mag() == M[0][2].mag() == 0
            and h[0].lo == h[0].hi == k[0].lo == k[0].hi == -ct.S, 'x1 balance')
    require(C[0].mag() == C[1].mag() == (C[2]-1).mag() == 0, 'sense row')
    require(M[1][1].mag() == M[2][2].mag() == (M[2][1]-1).mag() == 0
            and ct.S <= -49*M[1][2].hi <= -49*M[1][2].lo <= 49*ct.S, 'oscillator')
    # The two extra probes are abrupt, zero-phase, integer-period tones.
    require(mhz is None or (mhz in (4, 16) and type(mhz) is int and phase_index == 0),
            'unsupported probe')
    period, cycles, ramp = (PERIOD, 23, RAMP) if mhz is None else (640//mhz, 1, 0)
    omega = 2*cycles*_pi()/period
    # State order x1, x2, x3, sin, cos. The gain is held over each clock.
    F = _flow([row+[I(int(i == 0)), I(0)] for i, row in enumerate(M)]
              + [[I(0)]*4+[omega], [I(0)]*3+[-omega, I(0)]])
    phases = _phases((F[3][4], F[3][3]), phase_index, period)
    peak = _peak(tenths)
    total = I(0)
    stimulus = []
    for n in range(ramp+period):
        s, c = phases[n % period]
        a = peak*Q(min(n, ramp), ramp) if ramp else peak
        u = [(row[3]*s+row[4]*c)*a for row in F[:3]]
        # The integral over a full period is exactly zero after the staircase.
        stimulus.append((_scaled(total), *(_scaled(u[i]+F[i][0]*total) for i in (1, 2))))
        total += u[0]
    flow = ct.propagator(M)
    held = ct.mv(flow(I(1), True), h)
    new = ct.mv(flow(I(Q(1, 2)), True), k)
    rows = []
    for i in (1, 2):
        # Multiply x2,x3,s/15,p/15,j/15 respectively. x1 = total+(s+p/2)/15.
        row = F[i][1], F[i][2], F[i][0], held[i]-new[i]+F[i][0]/2, new[i]
        rows.append(tuple(map(_scaled, row)))
    return Map(pair, tenths, phase_index, tuple(rows), _scaled(-C[3]), tuple(stimulus), period, ramp)


def _word(v):
    return min(15, max(-15, 2*((15*v)//(2*D))+1))


def _state(total, s, p):
    require(abs(s) <= 65*15, 'word sum outside arithmetic budget')
    return total+(2*s+p)*(D//30)


def _offset(row, s, p, j, drive):
    return drive+(row[2]*s+row[3]*p+row[4]*j)//15


def _advance(row, x, y, offset):
    return (row[0]*x+row[1]*y)//D+offset


def replay(m, through, tie=1):
    """Rigorous trajectory. The free resonator preserves the (x2,w*x3) norm."""
    require(tie in (-1, 1) and through > 0, 'replay parameters')
    x = y = p = s = radius = excursions = peak = 0
    first = None
    top1 = top2 = top3 = 0
    a, b = m.rows
    for n in range(through+1):
        total, u, v = m.at(n)
        x1 = _state(total, s, p)
        low = max(abs(x1)-1, abs(x)-radius, abs(y)-7*radius)
        high = max(abs(x1)+1, abs(x)+radius, abs(y)+7*radius)
        if low > GUARD or n == through:
            require(low > GUARD or high < GUARD, 'ambiguous final guard')
            return dict(stop_clock=n if low > GUARD else None, decisions=n,
                        first_over_index=first, excursions=excursions, peak=peak,
                        peaks=(top1, top2, top3, peak),
                        state=(s, p, x, y, radius), guard_lower=low, guard_upper=high)
        require(high < GUARD, 'ambiguous guard')
        top1 = max(top1, abs(x1)+1)
        top2 = max(top2, abs(x)+radius)
        top3 = max(top3, abs(y)+7*radius)
        z, err = y-m.delay*p//15, 7*radius+2
        peak = max(peak, abs(z)+err)
        if abs(z)-err > LIMIT:
            excursions += 1
            if first is None:
                first = n
        else:
            require(abs(z)+err <= LIMIT, 'ambiguous excursion')
        if n == 0:
            j = tie
        else:
            j = _word(z-err-1)
            require(j == _word(z+err), 'ambiguous quantizer cell')
        x, y = (_advance(a, x, y, _offset(a, s, p, j, u)),
                _advance(b, x, y, _offset(b, s, p, j, v)))
        radius += 2*ROUND
        s, p = s-j, j


def hull(points):
    """Integer monotone-chain hull, including point and segment cases."""
    points = sorted(set(points))
    if len(points) <= 2:
        return points

    def chain(seq):
        out = []
        for x, y in seq:
            while len(out) >= 2:
                x0, y0 = out[-2]
                x1, y1 = out[-1]
                if (x1-x0)*(y-y0) > (x-x0)*(y1-y0):
                    break
                out.pop()
            out.append((x, y))
        return out[:-1]

    return chain(points)+chain(reversed(points))


def _clip(points, lower, upper):
    """Outer polygon vertices for intersection with a closed horizontal strip."""
    x0, y0 = points[-1]
    for x, y in points:
        if (lower is None or y >= lower) and (upper is None or y <= upper):
            yield x, y
        for level in (lower, upper):
            if level is not None and (y0 < level < y or y < level < y0):
                num = (x-x0)*(level-y0)
                yield x0+num//(y-y0), level
                yield x0-((-num)//(y-y0)), level
        x0, y0 = x, y


def cells(points, delay, p, radius=0, *, shift=0):
    """All intersected closed cells. The outer two extend to infinity."""
    offset = delay*p//15
    require(type(shift) is int and 0 <= shift < D//15, 'ordered thresholds')
    margin = 2+7*radius+shift
    lo = min(y for x, y in points)-offset-margin
    hi = max(y for x, y in points)-offset+margin
    for j in range(_word(lo-1), _word(hi)+1, 2):
        lower = None if j == -15 else offset+(j-1)*(D//15)-margin
        upper = None if j == 15 else offset+(j+1)*(D//15)+margin
        clipped = list(_clip(points, lower, upper))
        if clipped:
            yield j, clipped


def _rectangle(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _base(m):
    total = m.at(BASE)[0]
    return {(s, p): _rectangle(-3*D//10, 0, -3*D//10, 3*D//10)
            for s in range(380, 400, 2) for p in range(-7, 8, 2)
            if -8*D//100 <= _state(total, s, p) <= 28*D//100}


def _contain(table, base):
    """The destination polygons are rectangles by construction."""
    require(table and set(table) <= set(base), 'missing base index')
    slack = GUARD
    for key, points in table.items():
        (left, bottom), _, (right, top), _ = base[key]
        require(base[key] == _rectangle(left, right, bottom, top), 'malformed base')
        require(points, 'empty successor')
        for x, y in points:
            slack = min(slack, x-left, right-x, y-bottom, top-y)
    require(slack > 0, 'return outside base')
    return slack


def restart(m, base, tie):
    t = replay(m, BASE, tie)
    require(t['stop_clock'] is None, 'startup stop')
    s, p, x, y, r = t['state']
    box = _rectangle(x-r, x+r, y-7*r, y+7*r)
    t['entry_slack'] = _contain({(s, p): box}, base)
    return t


def step(m, n, table, *, shift=0):
    """One safe-state check and all successors. No flash-excursion pruning."""
    following = {}
    a, b = m.rows
    total, u, v = m.at(n)
    top1 = top2 = top3 = topv = branches = 0
    for (s, p), points in table.items():
        top1 = max(top1, abs(_state(total, s, p))+1)
        top2 = max(top2, max(abs(x) for x, y in points))
        top3 = max(top3, max(abs(y) for x, y in points))
        topv = max(topv, max(abs(y-m.delay*p//15)+2 for x, y in points))
        require(max(top1, top2, top3) < GUARD, 'polygon guard inconclusive')
        prior = branches
        for j, clipped in cells(points, m.delay, p, shift=shift):
            branches += 1
            out = following.setdefault((s-j, j), [])
            ux = _offset(a, s, p, j, u)
            uy = _offset(b, s, p, j, v)
            for x, y in clipped:
                x1, y1 = _advance(a, x, y, ux), _advance(b, x, y, uy)
                out.extend(_rectangle(x1-ROUND, x1+ROUND, y1-ROUND, y1+ROUND))
        require(branches > prior, 'empty quantizer branch')
    require(following, 'empty image')
    return ({key: hull(ps) for key, ps in following.items()},
            (top1, top2, top3, topv), branches)


def recurrence(m, start, table, length):
    """Refute an excursion-free window by propagating all such histories."""
    require(table and BASE <= start < start+length <= BASE+PERIOD, 'window outside period')
    paths = [(s, p, points) for (s, p), points in table.items()]
    a, b = m.rows
    radius = count = 0
    for n in range(start, start+length):
        following = []
        _, u, v = m.at(n)
        count += len(paths)
        for s, p, points in paths:
            require(abs(s) <= 65*15 and all(max(abs(x), abs(y)) < GUARD for x, y in points),
                    'window arithmetic budget')
            center, limit = m.delay*p//15, LIMIT+2+7*radius
            inside = hull(_clip(points, center-limit, center+limit))
            if not inside:
                continue
            old = len(following)
            for j, clipped in cells(inside, m.delay, p, radius):
                ux = _offset(a, s, p, j, u)
                uy = _offset(b, s, p, j, v)
                image = hull((_advance(a, x, y, ux), _advance(b, x, y, uy))
                             for x, y in clipped)
                following.append((s-j, j, image))
            require(len(following) > old, 'missing cell in window')
        if not following:
            return dict(first_index=start, last_index=n, polygons=count)
        paths = following
        radius += 2*ROUND
    raise ArithmeticError('excursion recurrence inconclusive')


def intersample(pair, peaks):
    """Use a closest endpoint of each clock. Supremums are over one clock."""
    M, h, k, _, _ = ct.model(pair)
    require(h[1].mag() == k[1].mag() == 0, 'x2 has no DAC source')
    a, b, c = (Q(top, D) for top in peaks[:3])
    p, q, w2 = M[1][0].mag(), M[2][0].mag(), M[1][2].mag()
    forcing = h[2].mag()+2*(k[2]-h[2]).mag()
    z1 = a+1
    require(w2 < 4, 'intersample closure')
    z3 = (c+(q*z1+b+p*z1/2+forcing)/2)/(1-w2/4)
    z2 = b+(p*z1+w2*z3)/2
    require(max(z1, z2, z3) < 32, 'intersample guard inconclusive')
    return [ct.upper(t) for t in (z1, z2, z3)]


def certificate(m):
    require((m.period, m.ramp) == (PERIOD, RAMP), 'wrong saturation stimulus')
    base = _base(m)
    starts = [restart(m, base, tie) for tie in (-1, 1)]
    table = base
    peaks = tuple(map(max, *(t['peaks'] for t in starts)))
    count = branches = 0
    window = None
    for n in range(BASE, BASE+PERIOD):
        if n == 4200:
            window = recurrence(m, n, table, 700)
        count += len(table)
        table, row, b = step(m, n, table)
        branches += b
        peaks = tuple(map(max, peaks, row))
    value = _contain(table, base)
    require(window is not None, 'missing excursion check')
    return dict(starts=starts, base_size=len(base), final_size=len(table),
                count=count, branches=branches, peaks=peaks, return_slack=value,
                between=intersample(m.pair, peaks), window=window)


def _lower(x):
    n = x*10**6//D
    return f'{n//10**6}.{n%10**6:06d}'


def _fingerprint(m):
    # Includes every fixed-point coefficient and the ordered staircase table.
    fields = (m.pair, m.tenths, m.phase_index, D, ROUND, PERIOD, RAMP, BASE,
              m.rows, m.delay, m.stimulus)
    return sha256(json.dumps(fields, separators=(',', ':')).encode('ascii')).hexdigest()


def record():
    invariant = {}
    for pair, name in ((False, 'direct'), (True, 'retuned_pair')):
        m = model(pair)
        result = certificate(m)
        starts = {}
        for key, t in zip(('lower', 'upper'), result['starts'], strict=True):
            require(t['excursions'] >= 2, 'repeated excursions required')
            starts[key] = dict(first_excursion_index=t['first_over_index'],
                               excursions=t['excursions'],
                               entry_slack_lower=_lower(t['entry_slack']))
        invariant[name] = dict(
            map_sha256=_fingerprint(m), phase_0_startup_by_reset_tie=starts,
            base_rectangles=result['base_size'], return_keys=result['final_size'],
            return_slack_lower=_lower(result['return_slack']),
            polygons=result['count'], cell_branches=result['branches'],
            mandatory_excursion_window_repeated_each_period=result['window'],
            all_decisions_abs_upper=dict(zip(('x1', 'x2', 'x3', 'v'),
                                             (ct.upper(Q(x, D)) for x in result['peaks']),
                                             strict=True)),
            continuous_abs_upper=dict(zip(('x1', 'x2', 'x3'), result['between'], strict=True)))
    controls = {}
    for phase in (2, 7):
        m = model(False, -4, phase)
        t = replay(m, 2**21)
        require(t['stop_clock'] and t['stop_clock'] > 10**6, 'late stop not established')
        controls[str(phase)] = dict(
            map_sha256=_fingerprint(m), first_excursion_index=t['first_over_index'],
            excursions=t['excursions'], first_stop_clock=t['stop_clock'],
            at_stop_abs_state_max_lower=_lower(t['guard_lower']),
            at_stop_abs_state_max_upper=ct.upper(Q(t['guard_upper'], D)))
    return dict(
        model='exact real CT E1 and analytically retuned DAC pair, nominal RC, no rescue',
        edges_clocks=dict(sample=0, main='1/2', delayed_pair=1),
        reset='zero x and previous DAC word, decision index 0',
        stimulus='3.68 MHz sine, phase 2*pi*i/64, gain 10^(dB/20) times min(n/4096,1) held per clock',
        sample_rate_hz=640000000, normalized_dac_peak=1, excursion='abs(v) > 16/15',
        guard='max abs(x) > 32 after update, first clock count is 1',
        fixed_point_denominator=D, row_error_units=ROUND,
        bounded=dict(db='-0.6', phase_indices=[0, 32], ties='either, ideal thresholds',
                     symmetry='phase 32 reverses all signs and the reset tie',
                     startup_decisions=BASE, period_clocks=PERIOD, models=invariant),
        controls=dict(db='-0.4', ties='upper, ideal thresholds', direct_by_phase=controls))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='compare the saved JSON byte for byte')
    args = parser.parse_args()
    target = Path(__file__).resolve().parents[1]/'results'/'saturation.json'
    data = json.dumps(record(), indent=2, sort_keys=True)+'\n'
    if args.check:
        require(target.read_bytes() == data.encode('utf-8'), 'saturation record mismatch')
        print('Saturation proof record matches.')
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data.encode('utf-8'))
        print('Wrote results/saturation.json')


if __name__ == '__main__':
    main()
