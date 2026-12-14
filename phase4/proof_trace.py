"""Restart the ideal E1 pair at each observed state. See docs/phase-iv-proof.md."""
from fractions import Fraction as Q
from functools import lru_cache
from math import isfinite
from numbers import Integral, Real

from formal import ctsdm_bound as ct
from formal.ctsdm_bound import I, require
from .proof import PEAK, SLEW, SENSE, STATE, SHIFT, LIMIT, T_PS, decimal

CODES = tuple(range(-15, 16, 2))


def _rational(x):
    if isinstance(x, Integral):
        return Q(int(x))
    if isinstance(x, Real) and not isinstance(x, Q):
        if not isfinite(x):
            raise ValueError('nonfinite reading')
        return Q(float(x))  # recorded binary value, exact
    return Q(x)


def _observed(x, radius):
    if x is None or (isinstance(x, Real) and not isfinite(x)):
        return None
    if isinstance(x, I):
        return x + I(-radius, radius)
    v = _rational(x)
    return I(v-radius, v+radius)


def _atan_small(d):
    # atan(1/d), d >= 5. Stop after a negative term, add the next to bound above.
    v = sum(Q((-1)**i, (2*i+1)*d**(2*i+1)) for i in range(30))
    return I(v, v+Q(1, 61*d**61))


PI = 16*_atan_small(5)-4*_atan_small(239)


@lru_cache(maxsize=1024)
def _phase(turns):
    quadrant = round(4*turns)
    a = 2*PI*(turns-Q(quadrant, 4))
    t2 = a*a
    s, c = a*ct.trig(t2, True), ct.trig(t2, False)
    return ((s, c), (c, -s), (-s, -c), (-c, s))[quadrant % 4]


@lru_cache(maxsize=16)
def _flow(frequency_mhz):
    """Exact model with outward enclosures, including continuous sinusoidal drive."""
    M, h, k, _, _ = ct.model(True)
    omega = 2*PI*(frequency_mhz/640)
    # Oscillator (sin,cos) drives x1. A constant drive uses the same input column.
    M = [row + [I(int(i == 0)), I(0)] for i, row in enumerate(M)]
    M += [[I(0)]*4+[omega], [I(0)]*3+[-omega, I(0)]]
    step = ct.propagator(M)
    F = step(I(1))[:3]
    L = [row[:3] for row in step(I(1), True)[:3]]
    K = [row[:3] for row in step(I('.5'), True)[:3]]
    return F, ct.mv(L, h), ct.mv(K, k), [row[0] for row in L]


def _next(x, old, new, n, amplitude, frequency_mhz, dc):
    F, H, B, U = _flow(frequency_mhz)
    tone = [v*amplitude for v in _phase((n*frequency_mhz/640) % 1)] if amplitude else [I(0)]*2
    return [f+h*Q(old, 15)+b*Q(new-old, 15)+u*dc
            for f, h, b, u in zip(ct.mv(F, x+tone), H, B, U, strict=True)]


def _magnitude(x):
    return Q(max(0, x.lo, -x.hi), ct.S), x.mag()


def _shift_needed(numerator, v):
    """Least possible shift of a nominal cut, allowing either tie and both outer rays."""
    lo, hi = Q(v.lo, ct.S), Q(v.hi, ct.S)
    left, right = Q(numerator-1, 15), Q(numerator+1, 15)
    return tuple(max(0, left-a if numerator > -15 else 0,
                     b-right if numerator < 15 else 0) for a, b in ((hi, lo), (lo, hi)))


class _Measure:
    def __init__(self, limit, expected, strict=False):
        self.limit, self.expected, self.strict = limit, expected, strict
        self.count = 0
        self.worst = self.outside = self.ambiguous = None
        self.high = -1

    def observe(self, bounds, n, old, new, axis, signed=None):
        low, high = bounds
        self.count += 1
        bad = low >= self.limit if self.strict else low > self.limit
        ok = high < self.limit if self.strict else high <= self.limit
        event = dict(clock=n, previous=old, word=new, axis=axis,
                     lower=decimal(low, upper=False, places=9), upper=decimal(high, places=9))
        if signed is not None:
            event['signed'] = [decimal(Q(signed.lo, ct.S), upper=False, places=9),
                               decimal(Q(signed.hi, ct.S), places=9)]
        if Q(event['upper']) > self.high:
            self.worst, self.high = event, Q(event['upper'])
        if bad and self.outside is None:
            self.outside = event
        if not ok and not bad and self.ambiguous is None:
            self.ambiguous = event

    def result(self):
        status = ('not_tested' if self.expected == 0 else 'outside' if self.outside
                  else 'ambiguous' if self.ambiguous else 'unobserved'
                  if self.count < self.expected else 'inside')
        return dict(status=status, checked=self.count, expected=self.expected,
                    worst=self.worst, first_outside=self.outside, first_ambiguous=self.ambiguous)


def check_trace(states, words, *, case_id, previous=0, flash=None, autonomous=False,
                amplitude=0, frequency_mhz=4, dc=0, x_radius=0, v_radius=0):
    """Test a finite trace. N+1 normalized state triples, N word numerators and N readings.

    The input is dc + amplitude*sin(2*pi*frequency_mhz*t/640), t in clocks.
    Mark any unobserved state or flash value None. Radii bound absolute readout error.
    Knowing the word was forced never imposes an autonomous legality requirement.
    """
    if not isinstance(case_id, str) or not case_id or type(autonomous) is not bool:
        raise ValueError('nonempty case_id and boolean autonomous required')
    if not isinstance(previous, Integral) or previous not in (0, *CODES):
        raise ValueError('previous must be idle 0 or a valid word numerator')
    previous = int(previous)
    n_steps = len(words)
    if not n_steps or any(not isinstance(w, Integral) or w not in CODES for w in words):
        raise ValueError('nonempty record of 4-bit word numerators required')
    if states is None:
        states = [None]*(n_steps+1)
    if flash is None:
        flash = [None]*n_steps
    if len(states) != n_steps+1 or len(flash) != n_steps:
        raise ValueError('expected N+1 states and N flash readings for N words')
    amplitude, frequency_mhz, dc, xr, vr = map(
        _rational, (amplitude, frequency_mhz, dc, x_radius, v_radius))
    if min(xr, vr, frequency_mhz) < 0 or frequency_mhz > 300:
        raise ValueError('nonnegative radii and frequency from 0 to 300 MHz required')

    def row(v):
        if v is None:
            return [None]*3
        if len(v) != 3:
            raise ValueError('state order is x1, x2, x3')
        return [_observed(z, xr) for z in v]

    state = _Measure(STATE, 3*n_steps)
    sensing = _Measure(SENSE, n_steps)
    word = _Measure(SHIFT, n_steps if autonomous else 0)
    clearance = _Measure(LIMIT-SHIFT, n_steps if autonomous else 0, strict=True)
    reset = _Measure(0, 4)
    x = row(states[0])
    old = previous
    reset.observe((Q(abs(old), 15),)*2, 0, old, int(words[0]), 'previous')
    for j, z in enumerate(x):
        if z is not None:
            reset.observe(_magnitude(z), 0, old, int(words[0]), f'x{j+1}')
    for n, w in enumerate(words):
        new = int(w)
        v = _observed(flash[n], vr)
        if v is not None:
            if x[2] is not None:
                sensing.observe(_magnitude(v-x[2]), n, old, new, 'b', v-x[2])
            if autonomous:
                word.observe(_shift_needed(new, v), n, old, new, 'minimum_shift')
                clearance.observe(_magnitude(v), n, old, new, 'flash', v)
        following = row(states[n+1])
        if None not in x:
            prediction = _next(x, old, new, n, amplitude, frequency_mhz, dc)
            for j, z in enumerate(following):
                if z is not None:
                    error = z-prediction[j]
                    state.observe(_magnitude(error), n, old, new, f'd{j+1}', error)
        old, x = new, following
    data = dict(state=state.result(), sensing=sensing.result(), word=word.result(),
                reset=reset.result(), clearance=clearance.result())
    required = ['state', 'reset']
    if autonomous or sensing.count:
        required.append('sensing')
    if autonomous:
        required.extend(('word', 'clearance'))
    statuses = [data[k]['status'] for k in required]
    rate = abs(amplitude)*frequency_mhz/320
    domain = (dc == 0 and (frequency_mhz == 0 or abs(amplitude) <= PEAK)
              and PI.mag()*rate <= SLEW)
    candidate = (autonomous and domain and data['clearance']['status'] == 'outside'
                 and all(data[k]['status'] == 'inside' for k in ('reset', 'state', 'sensing', 'word')))
    status = ('rejected' if 'outside' in statuses else 'inconclusive'
              if any(x != 'inside' for x in statuses) else 'forced_only'
              if not autonomous else 'outside_input_domain' if not domain else 'finite_pass')
    return dict(case_id=case_id, clocks=n_steps, autonomous=autonomous,
                previous=previous, input_in_domain=domain, amplitude=str(amplitude),
                frequency_mhz=str(frequency_mhz), dc=str(dc), x_radius=str(xr),
                v_radius=str(vr), status=status, contradiction_candidate=candidate, **data)


@lru_cache(maxsize=64)
def _synthetic_step(duration, tau_ps, amplitude):
    """Simulate continuous plant states incl. hidden DAC3 using a separate matrix solver."""
    import numpy as np
    from scipy.linalg import expm

    p, q, r, w2, d = map(float, ct.E1)
    w = np.sqrt(w2)
    g2, g3 = d*w/np.tan(w/2), d*w/np.sin(w/2)
    # x1, x2, x3, filtered copy, sine, cosine, main command, copy command
    a = np.zeros((8, 8))
    a[0, [4, 6]] = amplitude, -1
    a[1, [0, 2]] = p, -w2
    a[2, [0, 1, 6]] = q+d*w2, 1, -r-g2
    a[2, 3 if tau_ps else 7] = g3
    if tau_ps:
        a[3, [3, 7]] = np.array([-1., 1.])*float(T_PS)/tau_ps
    a[4, 5], a[5, 4] = np.pi/80, -np.pi/80
    return expm(a*duration)


def _simulate(name, *, forced=None, clocks=320, previous=0, amplitude=0,
              tau_ps=0, delay_ps=0, main_ps=0, aperture_ps=0, fault=None):
    """Zero-phase 4 MHz or zero input. All nonzero delays here are positive."""
    import numpy as np

    z = np.zeros(8)
    z[5] = 1
    z[3] = z[6] = z[7] = previous/15
    states, words, flash = [z[:3].copy()], [], []
    copy = delay_ps/float(T_PS)
    main = .5+main_ps/float(T_PS)
    sample = aperture_ps/float(T_PS)
    require(0 <= copy < main < 1 and 0 <= sample < main, 'edge order')
    old, termination = previous, 'horizon'

    def segment(state, length):
        return _synthetic_step(length, tau_ps, amplitude) @ state

    for n in range(len(forced) if forced is not None else clocks):
        # Old DAC3 command spans the boundary. There is no reset of the pole.
        at_copy = segment(z, copy)
        at_copy[7] = old/15
        sense = (segment(z, sample) if sample < copy else segment(at_copy, sample-copy))[2]
        if fault == 'sensing' and n == 4:
            sense += .0011
        cuts = np.arange(-14, 15, 2)/15
        if fault == 'bounded':
            sense += .00099*(-1)**n
            cuts += .00399*(-1.)**(n+1+np.arange(15))
        code = (int(forced[n]) if forced is not None else
                2*int(np.searchsorted(cuts, sense, side='right'))-15)
        if fault == 'word' and n == 4:
            code = -15 if sense > 0 else 15
        z = segment(at_copy, main-copy)
        z[6] = code/15
        z = segment(z, 1-main)
        if fault == 'bounded':
            z[:3] += .00399*np.array([(-1)**n, (-1)**(n//2), (-1)**(n//3)])
        states.append(z[:3].copy())
        flash.append(sense)
        words.append(code)
        old = code
        require(np.isfinite(z).all(), 'synthetic integration failed')
        if np.max(np.abs(z[:3])) > 32:
            termination = 'sampled_guard'
            break
    verdict = check_trace(states, words, previous=previous, case_id=name, amplitude=amplitude,
                          flash=flash, autonomous=forced is None)
    verdict.update(tau_ps=tau_ps, copy_delay_ps=delay_ps, main_delay_ps=main_ps,
                   aperture_ps=aperture_ps, termination=termination, words=words)
    if not name.startswith('forced_'):
        keep = {event['clock'] for field in ('state', 'sensing', 'word', 'clearance')
                for key in ('worst', 'first_outside', 'first_ambiguous')
                if (event := verdict[field][key]) is not None}
        verdict['snapshots'] = [
            dict(clock=n, before=states[n].round(10).tolist(), word=words[n],
                 after=states[n+1].round(10).tolist(), flash=round(float(flash[n]), 10))
            for n in sorted(keep)]
    return verdict


def _exact_controls():
    x0 = [I(0)]*3
    x1 = _next(x0, 0, 1, 0, Q(0), Q(4), Q(0))
    controls = []
    for title, fault, expected in (('exact', I(0), 'finite_pass'),
                                   ('added_0p005', I('.005'), 'rejected'),
                                   ('unresolved', I('.0039', '.0041'), 'inconclusive')):
        obs = [x1[0]+fault, *x1[1:]]
        r = check_trace([x0, obs], [1], case_id=title, autonomous=True, flash=[0])
        require(r['status'] == expected, 'state error control')
        controls.append(r)
    require(controls[1]['state']['first_outside']['axis'] == 'd1', 'injection missing')
    for title, x, v in (('missing_x2', [x0, [x1[0], None, x1[2]]], [0]),
                        ('missing_sense', [x0, x1], None)):
        r = check_trace(x, [1], case_id=title, autonomous=True, flash=v)
        require(r['status'] == 'inconclusive', 'unobserved measurement passed')
        controls.append(r)
    # Verify each nominal cut on both sides at both shift endpoints. Direct
    # fraction tests avoid any optimism from rounding a threshold to a float.
    for polarity in (-1, 1):
        require(_shift_needed(15*polarity, I(3*polarity)) == (0, 0), 'outer ray')
        for j in CODES[:-1]:
            v = I(Q(j+1, 15)+polarity*SHIFT)
            far = j if polarity > 0 else j+2
            lo, hi = _shift_needed(far, v)
            require(lo <= SHIFT <= hi, 'tie not enclosed')
            require(_shift_needed(far, v+I(polarity*Q(1, 10**6)))[0] > SHIFT,
                    'illegal neighboring word accepted')
    return controls


def _transitions(tau_ps, delay_ps, main_ps):
    n, failed = 0, 0
    worst, first = None, None
    for a in CODES:
        for b in CODES:
            r = _simulate(f'forced_{a}_{b}', forced=[a, b, b], tau_ps=tau_ps,
                          delay_ps=delay_ps, main_ps=main_ps)
            require(r['termination'] == 'horizon' and r['word']['status'] == 'not_tested',
                    'forced transition')
            n += 1
            if r['status'] == 'rejected':
                failed += 1
                if first is None:
                    first = dict(case_id=r['case_id'], **r['state']['first_outside'])
            else:
                require(r['status'] == 'forced_only', 'unresolved forced transition')
            m = r['state']['worst']
            if worst is None or Q(m['upper']) > Q(worst['upper']):
                worst = dict(case_id=r['case_id'], **m)
    require(n == 256 and (failed > 0 if max(tau_ps, delay_ps, main_ps) >= 2 else failed == 0),
            'transition negative control')
    return dict(cases=n, rejected=failed, worst=worst, first_outside=first,
                tau_ps=tau_ps, copy_delay_ps=delay_ps, main_delay_ps=main_ps)


def challenges():
    cases = _exact_controls()
    rails = [-15, 15]*8
    probes = [('rails', dict(forced=rails), 'forced_only'),
              ('rails_pole1', dict(forced=rails, tau_ps=1), 'forced_only'),
              ('rails_pole2', dict(forced=rails, tau_ps=2), 'rejected'),
              ('rails_late2', dict(forced=rails, delay_ps=2), 'rejected'),
              ('rails_main2', dict(forced=rails, main_ps=2), 'rejected'),
              ('positive_reset', dict(previous=1, clocks=16), 'rejected'),
              ('positive_rails', dict(previous=1, forced=rails), 'rejected'),
              ('bounded', dict(amplitude=10**(-.2), fault='bounded'), 'finite_pass'),
              ('illegal', dict(fault='word', clocks=8), 'rejected'),
              ('sensing_fault', dict(fault='sensing', clocks=8), 'rejected'),
              ('zero', {}, 'finite_pass'), ('sine', dict(amplitude=10**(-.2)), 'finite_pass'),
              ('sine_pole2', dict(amplitude=10**(-.2), tau_ps=2), 'finite_pass'),
              ('sine_late2', dict(amplitude=10**(-.2), delay_ps=2), 'finite_pass'),
              ('binary_peak_pilot', dict(amplitude=.631, aperture_ps=2), 'outside_input_domain'),
              ('sine_aperture2', dict(amplitude=10**(-.2), aperture_ps=2), 'finite_pass'),
              ('sine_aperture5', dict(amplitude=10**(-.2), aperture_ps=5), 'rejected')]
    for name, spec, expected in probes:
        r = _simulate(name, **spec)
        require(r['status'] == expected and not r['contradiction_candidate'], f'{name} control')
        cases.append(r)
    by_name = {r['case_id']: r for r in cases}
    for name, key in (('positive_reset', 'reset'), ('illegal', 'word'),
                      ('sensing_fault', 'sensing')):
        require(by_name[name][key]['status'] == 'outside', f'missing {key} rejection')
    require(by_name['positive_rails']['state']['status'] == 'inside'
            and Q(by_name['bounded']['word']['worst']['lower']) > Q('.003'),
            'prehistory or widened cut not exercised')
    grid = [_transitions(*params) for params in
            ((0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 2, 0), (0, 0, 2))]
    return dict(version=1, model='nominal E1 pair, synthetic', phase=0, seed=None, cases=cases,
                transitions=grid, thresholds_checked=15, outer_rays_checked=2)
