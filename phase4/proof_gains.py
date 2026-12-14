"""Joint gain and forecast bounds from a pair of forced step experiments.

All comparisons with error budgets use outward intervals and exact rational
polytope vertices. See docs/phase-iv-proof.md for the observation model.
"""
from fractions import Fraction as Q
from itertools import combinations, product
from math import ceil

from formal import ctsdm_bound as ct
from formal.ctsdm_bound import I, S, require
from .proof import T_PS, decimal

P, B, R, W2, D = map(Q, ct.E1)
NAMES = ('delta_B', 'G2', 'G3')
FACTORS = tuple(map(Q, ('1.001', '0.9995', '1.00075')))
PATTERN = (9, -9, 9, -4, 7, 0, -8, 6)  # fraction of epsilon in tenths
GAIN_GATE, OUTPUT_GATE = Q('0.01'), Q('0.00001')


def trig_pair(t):
    """cos(wt), sin(wt)/w for 0 <= t <= 1."""
    require(0 <= t <= 1 and isinstance(t, Q), 'fractional clock')
    a = I(W2*t*t)
    return ct.trig(a, False), ct.trig(a, True)*t


def tuned():
    c, s = trig_pair(Q(1, 2))
    require(c.lo > 0 and s.lo > 0, 'gain denominators')
    return I(W2*D), D*c/s, I(D)/s


def planted():
    return tuple(x*f for x, f in zip(tuned(), FACTORS, strict=True))


def rows(delay_ps=0, tau_ps=0, count=40):
    """One row per normalized step observation, physical gains in NAMES order."""
    delta, tau = Q(delay_ps)/T_PS, Q(tau_ps)/T_PS
    require(0 <= delta < 1 and tau >= 0, 'arrival time and pole')
    c, s = trig_pair(Q(1))

    def advance(z):
        a, b = z
        return c*a-W2*s*b, s*a+c*b

    main, copy = trig_pair(Q(1, 2)), trig_pair(1-delta)
    out = []
    for n in range(1, count+1):
        t = n-1-delta
        h3 = I(0)
        if t > 0:
            a, b = copy
            h3 = b
            if tau:
                # exp(-u) <= (1+u/32)^(-32) from exp(x) >= 1+x.
                rem = I(0, (1+t/(32*tau))**(-32))
                h3 -= (a+W2*tau*b-rem)*tau/(1+W2*tau*tau)
            copy = advance(copy)
        out.append(((main[0]-1)/W2, -main[1], h3))
        main = advance(main)
    return out


def _cross(u, v):
    return (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])


def _dot(u, v):
    return u[0]*v[0]+u[1]*v[1]+u[2]*v[2]


def _caps(matrix, targets, eps):
    """A priori magnitude bounds on the true gains by the first three slabs."""
    a, b, c = matrix[:3]
    inverse = (_cross(b, c), _cross(c, a), _cross(a, b))
    det = _dot(a, inverse[0])
    require(det.lo > 0 or det.hi < 0, 'unresolved rank')
    sign = 1 if det.lo > 0 else -1
    rhs = [I(v-eps, v+eps) for v in targets[:3]]
    return tuple(ceil((_dot(row, rhs)*sign/(sign*det)).mag())
                 for row in zip(*inverse, strict=True))


def _centers(matrix, caps):
    """Integer rows and bounds on |(true row - integer row/S) gain| times S."""
    for row in matrix:
        center = tuple((x.lo+x.hi)//2 for x in row)
        radius = sum(max(c-x.lo, x.hi-c)*m
                     for x, c, m in zip(row, center, caps, strict=True))
        yield center, radius


def _vertices(slabs):
    """Solve all triples of independent active faces over the integers."""
    vertices = set()
    faces = [(h, (lo, hi)) for h, lo, hi in slabs]
    require(_dot(faces[0][0], _cross(faces[1][0], faces[2][0])) != 0, 'unbounded LP')
    for (a, ra), (b, rb), (c, rc) in combinations(faces, 3):
        u, v, w = _cross(b, c), _cross(c, a), _cross(a, b)
        det = _dot(a, u)
        if not det:
            continue
        for i, j, k in product(ra, rb, rc):
            x = u[0]*i+v[0]*j+w[0]*k
            y = u[1]*i+v[1]*j+w[1]*k
            z = u[2]*i+v[2]*j+w[2]*k
            p = (x, y, z) if det > 0 else (-x, -y, -z)
            d = abs(det)
            for h, lo, hi in slabs:
                if not lo*d <= _dot(h, p) <= hi*d:
                    break
            else:
                vertices.add(tuple(Q(t, d) for t in p))
    return sorted(vertices)


def _integer(x):
    require(x.denominator == 1, 'non-grid observation')
    return x.numerator


def solve(matrix, targets, eps):
    """Outer and inner vertices. Empty outer set falsifies model plus budget."""
    caps = _caps(matrix, targets, eps)
    center = list(_centers(matrix, caps))

    def polytope(side):
        slabs = []
        for (h, pad), y in zip(center[:len(targets)], targets, strict=True):
            width = _integer(eps*S)+side*pad
            if width < 0:
                return []
            rhs = _integer(y*S)
            slabs.append((h, rhs-width, rhs+width))
        return _vertices(slabs)

    outer = polytope(1)
    if not outer:
        return [], [], center
    inner = polytope(-1)
    require(all(all(abs(x) <= m for x, m in zip(v, caps, strict=True)) for v in inner),
            'inner witness exceeds a priori box')
    return outer, inner, center


def _band(lo, hi):
    return [decimal(lo, upper=False), decimal(hi)]


def _mag_range(a, b):
    return max(0, a, -b), max(-a, b)


def _support(points):
    return [(min(coords), max(coords)) for coords in zip(*points, strict=True)]


def _relative(outer, inner, reference):
    """Bracket each maximum |candidate / true - 1|."""
    def ratio(x, t):
        require(t.lo > 0, 'positive reference')
        a, b = sorted([x*S/t.hi-1, x*S/t.lo-1])
        return _mag_range(a, b)

    values = []
    for pair, witnesses, t in zip(_support(outer), _support(inner), reference, strict=True):
        values.append((max(ratio(x, t)[0] for x in witnesses),
                       max(ratio(x, t)[1] for x in pair)))
    return values


def _verdict(a, b, gate):
    return 'pass' if b < gate else 'fail' if a >= gate else 'unresolved'


def _maximum(bounds):
    return max(v[0] for v in bounds), max(v[1] for v in bounds)


def _forecast(outer, inner, center, true_values, first, pulse=False):
    offset = 0 if pulse else D  # All held-out indices exceed 1.
    bands, errors = [], []
    for i in range(first-1, first+7):
        h, pad = center[i]
        y = true_values[i]
        vlo, vhi = Q(y.lo, S), Q(y.hi, S)
        outside = [_dot(h, v) for v in outer]
        inside = [_dot(h, v) for v in inner]
        low, high = offset+(min(outside)-pad)/S, offset+(max(outside)+pad)/S
        # An inner vertex gives an attainable prediction. Use the endpoint
        # closest to truth to bound its absolute error from below.
        lower = max(0, vlo-(offset+(min(inside)+pad)/S), offset+(max(inside)-pad)/S-vhi)
        upper = max(vhi-low, high-vlo)
        errors.append((lower, upper))
        bands.append(_band(low, high))
    lo, hi = _maximum(errors)
    return dict(first=first, bands=bands, error=_band(lo, hi),
                gate=_verdict(lo, hi, OUTPUT_GATE))


def _infeasible(matrix, observed):
    # Alternating 3-by-3 minors annihilate all three columns of the first
    # four rows. The discrepancy in this linear combination bounds epsilon.
    weights = []
    for i in range(4):
        a, b, c = [matrix[j] for j in range(4) if j != i]
        weights.append((-1)**i*_dot(a, _cross(b, c)))
    gap = ct.dot(weights, observed[:4])
    return Q(max(gap.lo, -gap.hi, 0), S)/ct.one(weights)


def _witness(inner, matrix, observed, eps):
    # Move a tiny distance toward the vertex centroid before decimal printing.
    # Check this reported point directly on the interval rows.
    nominal = [Q(g.lo+g.hi, 2*S) for g in planted()]
    extreme = max(inner, key=lambda v: max(abs(x/a-1) for x, a in zip(v, nominal, strict=True)))
    middle = [sum(column)/len(inner) for column in zip(*inner, strict=True)]
    point = [decimal(x+(a-x)/10**8, places=18) for x, a in zip(extreme, middle, strict=True)]
    gain = list(map(Q, point))
    worst = max((_dot(row, gain)-y).mag()
                for row, y in zip(matrix[:len(observed)], observed, strict=True))
    require(worst <= eps, 'rounded gain witness infeasible')
    return point


def fit(name, matrix, targets, true_values, eps, n, *, matched, pulse=False):
    outer, inner, center = solve(matrix, targets[:n], eps)
    record = dict(fixture=name, n=n, epsilon=str(eps), outer_vertices=len(outer),
                  inner_vertices=len(inner))
    if not outer:
        require(not matched, 'matched experiment infeasible')
        floor = _infeasible(matrix, targets)
        require(floor > eps, 'missing four-sample infeasibility witness')
        return dict(**record, status='empty',
                    first_four_required_epsilon_lower=decimal(floor, upper=False))
    require(inner, 'outer feasible, no verified witness')
    gain_ranges = _support(outer)
    recovery = _relative(outer, inner, planted())
    design = _relative(outer, inner, tuned())
    lo, hi = _maximum(recovery)
    dlow, dhigh = _maximum(design)
    require(lo <= hi and dlow <= dhigh, 'relative error enclosure')
    if matched:
        require(_verdict(lo, hi, GAIN_GATE) != 'unresolved', 'gain decision unresolved')
    upcoming = _forecast(outer, inner, center, true_values, n+1, pulse)
    common = _forecast(outer, inner, center, true_values, 33, pulse) if n != 32 else None
    return dict(**record, status='feasible', gains=[_band(*v) for v in gain_ranges],
                witness=_witness(inner, matrix, targets[:n], eps),
                recovery_per_gain=[_band(*v) for v in recovery],
                recovery_max=_band(lo, hi), recovery_gate=_verdict(lo, hi, GAIN_GATE),
                detuning_max=_band(dlow, dhigh), detuning_gate=_verdict(dlow, dhigh, GAIN_GATE),
                next_eight=upcoming, decisions_33_to_40=common)


def _observations(matrix, pulse=False):
    values = [(0 if pulse and i else D)+_dot(row, planted()) for i, row in enumerate(matrix)]
    # Center readings on a fixed rational grid, with a bound on the rounding.
    fixed = [Q(round(Q(v.lo+v.hi, 2*S)*10**18), 10**18) for v in values]
    require(max((v-f).mag() for v, f in zip(values, fixed, strict=True)) < Q('1e-16'),
            'analog center resolution')
    return values, fixed


def condition():
    c, s = trig_pair(Q(1, 2))
    gain = c*c/(W2*s*s)
    alt = (2+2*trig_pair(Q(1))[0])/(4*W2*s*s)
    require(gain.lo <= alt.hi and alt.lo <= gain.hi and
            Q('172.25') < Q(gain.lo, S) <= Q(gain.hi, S) < Q('172.27'), 'conditioning')
    return _band(Q(gain.lo, S), Q(gain.hi, S))


def _simulation(values, delay_ps, tau_ps, *, pulse=False):
    """Check signs in both forced histories and the response after subtraction.

    Full state propagation stops on the shared sampled guard. Also integrate
    the difference equations alone to check all theoretical observations.
    """
    import numpy as np
    from scipy.linalg import expm

    delta, tau = float(Q(delay_ps)/T_PS), float(Q(tau_ps)/T_PS)
    w, d = np.sqrt(float(W2)), float(D)
    u, g, j = (float(f)*x for f, x in zip(FACTORS, (
        d*w*w, d*w/np.tan(w/2), d*w/np.sin(w/2)), strict=True))
    # x1, direct x2,x3, pair x2,x3, b, a, copy command
    full = np.zeros((8, 8))
    full[0, 6] = -1
    full[1, [0, 2]] = full[3, [0, 4]] = float(P), -w*w
    full[2, [0, 1, 6]] = float(B), 1, -float(R)
    full[4, [0, 3, 6]] = float(B)+u, 1, -(float(R)+g)
    full[4, 5 if tau else 7] = j
    # x2 difference + delta_B*x1, x3 difference, b, a, copy command
    diff = np.zeros((5, 5))
    diff[0, [1, 3]] = -w*w, -u
    diff[1, [0, 3]] = 1, -g
    diff[1, 2 if tau else 4] = j
    if tau:
        for a in (full, diff):
            a[-3, [-3, -1]] = -1/tau, 1/tau

    def run(a, complete):
        half = expm(a*.5)
        prior, middle = expm(a*delta), expm(a*(.5-delta))
        z = np.zeros((len(a), 2))
        commands = np.array([-1., 1.])/15
        outputs, peak = [], 0.
        for n in range(1, len(values)+1):
            z = prior @ z
            z[-1] = z[-2]
            z = middle @ z
            z[-2] = commands if not pulse or n == 1 else (-1)**n/15
            z = half @ z
            peak = max(peak, float(np.max(np.abs(z[:-3]))))
            if peak > 32:
                return n, outputs, peak
            e = (z[4]-z[2] if complete else z[1])+d*z[-2]
            outputs.append((e[1]-e[0])/(commands[1]-commands[0]))
        return None, outputs, peak

    guard, physical, top = run(full, True)
    stop, reduced, _ = run(diff, False)
    require(guard == (None if pulse else 18) and stop is None, 'forced history guard')

    def error(seq):
        return max((v-Q(float(x))).mag() for v, x in zip(values[:len(seq)], seq, strict=True))

    e1, e2 = error(physical), error(reduced)
    require(max(e1, e2) < Q('1e-8'), 'independent matrix check')
    return dict(delay_ps=delay_ps, tau_ps=tau_ps, stimulus='pulse' if pulse else 'step',
                full_guard=guard, sampled_peak_at_stop_or_end=round(top, 6),
                full_checked=len(physical), full_error_upper=decimal(e1, places=9),
                difference_checked=len(reduced), difference_error_upper=decimal(e2, places=9))


def _conditioning(matrix, n, *, pulse=False):
    """Unit error ball. A pair of feasible gains can be separated by twice this."""
    outer, inner, center = solve(matrix, [Q(0)]*n, Q(1))
    support = _support(outer)
    attainable = _support(inner)
    radii, relative = [], []
    for (a, b), (c, d), g in zip(support, attainable, planted(), strict=True):
        lo, hi = max(-c, d), max(-a, b)
        radii.append(_band(lo, hi))
        relative.append(_band(lo*S/g.hi, hi*S/g.lo))
    lo, hi = max(-attainable[0][0], attainable[0][1])/W2, max(-support[0][0], support[0][1])/W2
    if n == 3:
        c1, c2 = map(Q, condition())
        if pulse:
            # Substitute r1=p1, r2=p1+p2, r3=p1+p2+p3 into the recurrence.
            require(trig_pair(Q(1))[0].lo*2 > S, 'pulse coefficient sign')
            c1, c2 = (1+c1)/2, (1+c2)/2
        require(lo <= c2 and c1 <= hi, 'three-point coefficient')
    # Subtract D so the forecast routine computes the directional error only.
    zero = [I(D)]*len(matrix)
    forecasts = [_forecast(outer, inner, center, zero, start)['error'] for start in (n+1, 33)]
    return dict(n=n, k_radius=_band(lo, hi), physical_radii=radii,
                relative_radii=relative, next_eight_radius=forecasts[0],
                decisions_33_to_40_radius=forecasts[1])


def _unit_radius(matrix):
    # Exact angle test via 333/106 < pi < 355/113. Decisions 1,12,22
    # have positive barycentric weights for the origin on the unit circle.
    require(20**2*W2 < Q(333, 106)**2 < Q(355, 113)**2 < 21**2*W2
            and 21**2*W2 < (2*Q(333, 106))**2, 'half turn')
    check = [_conditioning(matrix, n) for n in (21, 22)]
    require(Q(check[0]['k_radius'][0]) > 1
            and Q(check[1]['k_radius'][0]) <= 1 <= Q(check[1]['k_radius'][1]),
            'unit k radius threshold')
    return dict(first_count=22, decisions=[1, 12, 22], checks=check)


def _centroid(actual, delay):
    """Uniform step-response difference via the variance of an exponential delay."""
    tau, delta = Q(1)/T_PS, Q(2)/T_PS
    w_upper = Q('.1521')
    require(0 < W2 < w_upper*w_upper and tau < 1-delta, 'copy response')
    tail = tau*(1+(1-delta)/(32*tau))**(-32)
    upper = planted()[2].mag()*(w_upper*tau*tau/2+tail)
    first40 = max((_dot(a, planted())-_dot(b, planted())).mag()
                  for a, b in zip(actual, delay, strict=True))
    require(first40 <= upper < Q('6.001e-8'), 'centroid ambiguity')
    return dict(first_40_upper=decimal(first40), all_decisions_upper=decimal(upper))


def identify():
    ideal, actual, delayed = rows(), rows(2, 1), rows(3, 0)
    iv, iy = _observations(ideal)
    av, ay = _observations(actual)
    pulse_rows = ideal[:1] + [tuple(x-y for x, y in zip(r, old, strict=True))
                              for r, old in zip(ideal[1:], ideal[:-1], strict=True)]
    pv, py = _observations(pulse_rows, pulse=True)
    controls = [_simulation(iv, 0, 0), _simulation(av, 2, 1),
                _simulation(pv, 0, 0, pulse=True)]
    counts = (3, 8, 32)
    conditioning = [_conditioning(ideal, n) for n in counts]
    trials = []

    def experiment(name, matrix, values, data, eps, *, noise=False, fault=False,
                   matched=True, sizes=counts, pulse=False):
        observations = [y-(0 if pulse and i else D)+(eps*PATTERN[i % len(PATTERN)]/10 if noise else 0)
                        for i, y in enumerate(data)]
        if fault:
            observations[3] += Q('.001')
        if matched:
            for row, z in zip(matrix, observations, strict=True):
                require((_dot(row, planted())-z).mag() < eps, 'planted gains not feasible')
        for n in sizes:
            result = fit(name, matrix, observations, values, eps, n, matched=matched, pulse=pulse)
            if matched:
                for block in (result['next_eight'], result['decisions_33_to_40']):
                    if block:
                        for i, (l, h) in enumerate(block['bands'], block['first']-1):
                            require(Q(l) <= Q(values[i].lo, S) <= Q(values[i].hi, S) <= Q(h),
                                    'matched prediction excluded the actual sample')
            trials.append(result)

    fine = Q('1e-5')
    for eps in (fine, Q('1e-4')):
        experiment('ideal_center', ideal, iv, iy, eps)
        experiment('ideal_noise', ideal, iv, iy, eps, noise=True)
    experiment('pulse_center', pulse_rows, pv, py, fine, pulse=True)
    experiment('pulse_noise', pulse_rows, pv, py, fine, pulse=True, noise=True)
    for label, h in (('ignored', ideal), ('delay_only', rows(2, 0)),
                     ('delay_and_pole', actual), ('same_centroid', delayed)):
        experiment('late_'+label, h, av, ay, fine, noise=True, matched=h is actual)
    experiment('corrupted_4', ideal, iv, iy, fine, fault=True, matched=False, sizes=(8, 32))
    require(all(r['status'] == 'empty' for r in trials if r['fixture'] == 'corrupted_4'),
            'corrupted reading not detected')

    def outcomes(name, eps):
        selected = [r for r in trials if r['fixture'] == name and Q(r['epsilon']) == eps]
        return [r.get('recovery_gate', r['status']) for r in selected]

    require(outcomes('ideal_center', fine) == ['pass']*3
            and outcomes('ideal_center', Q('1e-4')) == ['fail', 'pass', 'pass']
            and outcomes('late_ignored', fine) == outcomes('late_delay_only', fine)
            == ['fail', 'empty', 'empty']
            and outcomes('late_delay_and_pole', fine) == outcomes('late_same_centroid', fine)
            == ['pass']*3, 'gain control changed')
    require([r['next_eight']['gate'] for r in trials if r['fixture'] == 'pulse_center']
            == ['fail']*3, 'pulse holdout control changed')
    return dict(unit_radius=_unit_radius(ideal), centroid_gap=_centroid(actual, delayed),
                gain_order=NAMES, gains_relative_to_tune=[str(f) for f in FACTORS],
                tuned=[_band(Q(g.lo, S), Q(g.hi, S)) for g in tuned()],
                planted=[_band(Q(g.lo, S), Q(g.hi, S)) for g in planted()],
                normalized_step='2/15', noise_tenths=PATTERN, sample_gate=str(OUTPUT_GATE),
                coefficient_gate=str(GAIN_GATE), conditioning=conditioning, cot2=condition(),
                matrix_checks=controls, pulse_centers=[decimal(y, places=18) for y in py],
                pulse_conditioning=[_conditioning(pulse_rows, n, pulse=True) for n in counts],
                ideal_centers=[decimal(y, places=18) for y in iy],
                late_centers=[decimal(y, places=18) for y in ay], trials=trials)
