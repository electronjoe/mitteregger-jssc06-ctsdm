"""Optional same-phase comparison using the saturation checker. No saved inputs.

Run python -m formal.phase_controls from the repository root. A mismatch raises.
"""
from fractions import Fraction as Q

from formal import saturation as sat


def _start(m, n, base, tie):
    t = sat.replay(m, n, tie)
    sat.require(t['stop_clock'] is None, 'startup stop')
    s, p, x, y, r = t['state']
    box = sat._rectangle(x-r, x+r, y-7*r, y+7*r)
    sat._contain({(s, p): box}, base)
    return t


def ramp(index, pair):
    """Use a base near the phase's first rising zero after the staircase."""
    m = sat.model(pair, -6, index)
    first = {2: 4168, 7: 4155}[index]
    total = m.at(first)[0]
    d = sat.D//100
    base = {(s, p): sat._rectangle(-34*d, 3*d, -36*d, 36*d)
            for s in range(370+first % 2, 420, 2) for p in range(-7, 8, 2)
            if -8*d <= sat._state(total, s, p) <= 28*d}
    sat.require(len(base) == 24, 'base count')
    starts = [_start(m, first, base, tie) for tie in (-1, 1)]
    peaks = tuple(map(max, *(t['peaks'] for t in starts)))
    table, window = base, None
    for n in range(first, first+sat.PERIOD):
        if not pair and n == 4200:
            window = sat.recurrence(m, n, table, 700)
        # Do not catch exceptions from the checker. Record an inconclusive
        # enclosure only where a source polygon itself breaches the guard.
        if pair and any(max(abs(x), abs(y)) >= sat.GUARD
                        for polygon in table.values() for x, y in polygon):
            return dict(status='inconclusive', polygon_guard_index=n)
        table, row, _ = sat.step(m, n, table)
        peaks = tuple(map(max, peaks, row))
    slack = sat._contain(table, base)
    sat.require(window is not None or pair, 'missing excursion window')
    return dict(status='bounded', startup_excursions=[t['excursions'] for t in starts],
                return_slack_lower=sat._lower(slack),
                sampled_abs_upper=[sat.ct.upper(Q(x, sat.D)) for x in peaks],
                continuous_abs_upper=sat.intersample(pair, peaks), window=window)


def late_stop(index):
    t = sat.replay(sat.model(False, -4, index), 2**21, tie=1)
    sat.require(t['stop_clock'] is not None and t['guard_lower'] > sat.GUARD,
                'stop not certified')
    return dict(first_over_index=t['first_over_index'], excursions=t['excursions'],
                stop_clock=t['stop_clock'])


def result(index):
    return dict(direct_minus_0_6=ramp(index, False),
                direct_minus_0_4=late_stop(index), pair_minus_0_6=ramp(index, True))


# Outward decimal bounds. Sampled order is x1,x2,x3,v. Continuous order is x1,x2,x3.
# The startup counts use lower and upper reset ties, in that order.
EXPECTED = {
    2: dict(
        direct_minus_0_6=dict(
            status='bounded', startup_excursions=[10, 5], return_slack_lower='0.098628',
            sampled_abs_upper=['0.873881', '2.359326', '4.178163', '3.216708'],
            continuous_abs_upper=['1.873881', '3.031371', '8.435635'],
            window=dict(first_index=4200, last_index=4557, polygons=85893)),
        direct_minus_0_4=dict(first_over_index=3603, excursions=112579, stop_clock=1258781),
        pair_minus_0_6=dict(status='inconclusive', polygon_guard_index=5305)),
    7: dict(
        direct_minus_0_6=dict(
            status='bounded', startup_excursions=[10, 9], return_slack_lower='0.012555',
            sampled_abs_upper=['1.068204', '2.320742', '4.133596', '3.172141'],
            continuous_abs_upper=['2.068204', '3.053872', '8.566284'],
            window=dict(first_index=4200, last_index=4632, polygons=952367)),
        direct_minus_0_4=dict(first_over_index=3936, excursions=101880, stop_clock=1136503),
        pair_minus_0_6=dict(status='inconclusive', polygon_guard_index=5901)),
}


if __name__ == '__main__':
    for i in (2, 7):
        data = result(i)
        sat.require(data == EXPECTED[i], f'phase {i} comparison mismatch')
        print(f'Phase {i} matched. Direct bounded at -0.6 dB, '
              f'first stop at {data["direct_minus_0_4"]["stop_clock"]} clocks at -0.4 dB. '
              'Pair inconclusive at -0.6 dB.', flush=True)
