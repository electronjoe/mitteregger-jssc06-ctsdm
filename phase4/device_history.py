"""How much ladder error is necessary to replay a known overload history?"""
from fractions import Fraction as Q
from math import ceil, floor

from formal import offsets, saturation as sat
from formal.ctsdm_bound import require

LIMIT = Q(9999, 40000)  # total offset cap in LSB
RADIUS = Q(1, 8)       # half of one trim step
SEGMENT = Q(1, 25)


def observations(pair, words):
    """Enclose the pre-quantization sample conditional on the specified past."""
    m = sat.model(pair, -40, 0, mhz=16)
    a, b = m.rows
    x = y = p = s = radius = 0
    for n, word in enumerate([*words, None]):
        total, u, v = m.at(n)
        require(max(abs(sat._state(total, s, p))+1, abs(x)+radius,
                    abs(y)+7*radius) < sat.GUARD, "history hit guard")
        z, err = y-m.delay*p//15, 7*radius+2
        if word is None:
            require(abs(z)-err > sat.LIMIT, "no strict excursion")
            break
        require(abs(z)+err < sat.LIMIT, "earlier excursion")
        yield (word+15)//2, Q(15*(z-err), 2*sat.D), Q(15*(z+err), 2*sat.D)
        x, y = (sat._advance(a, x, y, sat._offset(a, s, p, word, u)),
                sat._advance(b, x, y, sat._offset(b, s, p, word, v)))
        s, p = s-word, word  # signed cumulative feedback, as in saturation.py
        radius += 2*sat.ROUND


def intervals(samples, slack, radius=RADIUS):
    """None gives necessary intervals. Positive slack gives sufficient ones."""
    lo, hi = [-LIMIT]*15, [LIMIT]*15
    for j, a, b in samples:
        for i in range(15):
            if i < j:
                top = b if slack is None else a-slack
                hi[i] = min(hi[i], top-(i-7))
            else:
                bottom = a if slack is None else b+slack
                lo[i] = max(lo[i], bottom-(i-7))
    require(all(a <= b for a, b in zip(lo, hi)), "empty shift interval")
    r = radius if slack is None else radius-slack
    return lo, hi, [Q(0), *(a-r for a in lo), Q(0)], [Q(0), *(b+r for b in hi), Q(0)]


def slope(lower, upper):
    return max(((a-b)/abs(i-j), i, j)
               for i, a in enumerate(lower) for j, b in enumerate(upper) if i != j)


def construct(samples, budget, slack, radius=RADIUS):
    lo, hi, lower, upper = intervals(samples, slack, radius)
    # The lower/upper Lipschitz extensions bound each possible tap.
    # Clamping zero between them preserves the Lipschitz constant.
    taps = []
    for i in range(17):
        left = max(a-budget*abs(i-j) for j, a in enumerate(lower))
        right = min(b+budget*abs(i-j) for j, b in enumerate(upper))
        require(left <= right, "ladder budget")
        taps.append(min(max(Q(0), left), right))
    shifts = [min(max(x, a), b) for x, a, b in zip(taps[1:-1], lo, hi, strict=True)]
    segments = [b-a for a, b in zip(taps, taps[1:])]
    raw = [s-x for s, x in zip(shifts, taps[1:-1], strict=True)]
    require(taps[0] == taps[-1] == sum(segments) == 0 and max(map(abs, segments)) <= budget < 1,
            "endpoint or segment")
    require(max(map(abs, raw)) < radius and max(map(abs, shifts)) <= LIMIT, "nonclipped trim")
    # Trial trim settings all settle to zero. Reconstruct the ladder from its resistors.
    cuts = [i-7+raw[i]+sum(segments[:i+1]) for i in range(15)]
    clearance = min((a-cut if i < j else cut-b)
                    for j, a, b in samples for i, cut in enumerate(cuts))
    require(clearance >= slack > 0, "comparison inconclusive")
    return dict(max_segment_lsb=str(budget), segment_errors_lsb=list(map(str, segments)),
                null_lsb=list(map(str, raw)), shifts_lsb=list(map(str, shifts)),
                decision_margin_lsb=str(clearance))


def history(pair, mask, last):
    archived = offsets.witness(pair, mask, last)
    samples = list(observations(pair, archived["words"]))
    require(len(samples) == last, "history length")
    lower, i, j = slope(*intervals(samples, None)[2:])
    slack = Q(1, 10**12)
    upper, _, _ = slope(*intervals(samples, slack)[2:])
    require(0 <= lower <= upper and upper-lower < Q(1, 10**10), "unresolved optimum")
    construct(samples, upper, slack)
    # Larger clearances for a readable construction at the test budget or
    # the first sufficient 0.01 LSB grid point, tested independently below.
    trial = Q(1, 100000)
    needed, _, _ = slope(*intervals(samples, trial)[2:])
    budget = max(SEGMENT, Q(ceil(100*needed), 100))
    require((lower > SEGMENT) or (budget == SEGMENT), "0.04 decision unresolved")
    # Identify the pair of actual decisions attaining the lower bound.
    a, n = max((left-(i-8), n) for n, (code, left, _) in enumerate(samples) if code < i)
    b, m = min((right-(j-8), n) for n, (code, _, right) in enumerate(samples) if code >= j)
    require((a-b-2*RADIUS)/abs(i-j) == lower, "limiting comparison pair")
    return dict(mask=mask, words=archived["words"], first_excursion=last,
                limiting_decisions=[n, m], necessary_offsets_lsb=[str(a), str(b)],
                lower_lsb=f"{floor(10**9*lower)/10**9:.9f}",
                upper_lsb=f"{ceil(10**9*upper)/10**9:.9f}", limiting_taps=[i, j],
                feasible_at_004=upper <= SEGMENT, construction=construct(samples, budget, trial))


def residuals():
    from .guard import emit
    import sys
    rows=[]
    for pair,mask,last in offsets.CASES:
        samples=list(observations(pair,offsets.witness(pair,mask,last)['words']))
        for radius in (Q(1,8),Q(3,16),Q(1,4)):
            slack=Q(1,10**12)
            lower=max(Q(0),slope(*intervals(samples,None,radius)[2:])[0])
            upper=max(Q(0),slope(*intervals(samples,slack,radius)[2:])[0])
            require(lower<=upper<lower+Q(1,10**10),'gap')
            construct(samples,upper,slack,radius)
            rows.append(dict(model='pair' if pair else 'direct',mask=mask,last=last,
                             radius_lsb=str(radius),lower_nano_lsb=floor(10**9*lower),
                             upper_nano_lsb=ceil(10**9*upper)))
    emit('residuals',rows,'--check' in sys.argv)


if __name__=='__main__':
    residuals()
